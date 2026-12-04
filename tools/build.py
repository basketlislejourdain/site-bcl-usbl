#!/usr/bin/env python3
"""Construit le site (dossier docs/) à partir des maquettes (src/pages/*.dc.html).

Usage : python3 tools/build.py
Le dossier docs/ est ce que GitHub Pages publie. Ne pas le modifier à la main :
modifier src/ puis relancer ce script.
"""
import hashlib
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
OUT = ROOT / "docs"
SITE_CFG = json.loads((SRC / "site.json").read_text(encoding="utf-8"))

# page de sortie : (maquette ordinateur, maquette mobile, titre, description)
PAGES = {
    "index": ("MainV2", "Mobile", "Club de basket à L'Isle-Jourdain (Gers) | BCL & USBL",
              "Club de basket à L'Isle-Jourdain (32, Gers) : le BCL pour les filles, l'USBL pour les garçons. Mini-basket dès 4 ans, jeunes, seniors et loisirs. Inscriptions 2026-2027."),
    "clubs": ("Clubs", "MClubs", "Les clubs BCL et USBL | Basket L'Isle-Jourdain",
              "Histoire, valeurs, bureaux et salles du Basket Club Lislois (filles) et de l'USBL (garçons), les deux clubs de basket de L'Isle-Jourdain dans le Gers."),
    "engagements": ("Engagements", "MEngagements", "Nos engagements | Basket L'Isle-Jourdain",
              "Citoyenneté, sport santé et lutte contre les violences : les engagements du BCL et de l'USBL, clubs de basket de L'Isle-Jourdain (Gers)."),
    "equipes": ("Equipes", "MEquipes", "Équipes et horaires d'entraînement | Basket L'Isle-Jourdain",
              "Toutes les équipes de basket de L'Isle-Jourdain, du mini-basket (U5) aux seniors : coachs, salles et horaires d'entraînement 2026-2027, filles et garçons."),
    "matchs": ("Matchs", "MMatchs", "Matchs et résultats | Basket L'Isle-Jourdain",
              "Matchs de la semaine, calendrier et résultats des équipes du BCL et de l'USBL, le basket à L'Isle-Jourdain (Gers). Données FFBB à jour."),
    "evenements": ("Evenements", "MEvenements", "Événements et tournois | Basket L'Isle-Jourdain",
              "Tournois, stages, soirées et assemblées : l'agenda et les photos des événements du basket à L'Isle-Jourdain (BCL et USBL)."),
    "partenaires": ("Partenaires", "MPartenaires", "Devenir partenaire | Basket L'Isle-Jourdain",
              "Entreprises et commerçants : soutenez le basket à L'Isle-Jourdain. Offres de partenariat, mécénat et bon de commande BCL / USBL 2026-2027."),
    "benevoles": ("Benevoles", "MBenevoles", "Devenir bénévole | Basket L'Isle-Jourdain",
              "Donnez un coup de main au BCL et à l'USBL : découvrez les missions bénévoles du basket à L'Isle-Jourdain (Gers)."),
    "infos": ("Infos", "MInfos", "Inscription, tarifs et contact | Basket L'Isle-Jourdain",
              "S'inscrire au basket à L'Isle-Jourdain : tarifs 2026-2027, catégories par année de naissance, pièces à fournir, séances d'essai, salles et contact."),
}
SHARED = ["Header", "Footer", "MHeader", "MFooter", "MMenu"]

# lien de maquette -> page du site
LINKS = {
    "MainV2": "index.html", "Main": "index.html", "Mobile": "index.html",
    "Clubs": "clubs.html", "MClubs": "clubs.html",
    "Engagements": "engagements.html", "MEngagements": "engagements.html",
    "Equipes": "equipes.html", "MEquipes": "equipes.html",
    "Matchs": "matchs.html", "MMatchs": "matchs.html",
    "Evenements": "evenements.html", "MEvenements": "evenements.html",
    "Partenaires": "partenaires.html", "MPartenaires": "partenaires.html",
    "Benevoles": "benevoles.html", "MBenevoles": "benevoles.html",
    "Infos": "infos.html", "MInfos": "infos.html",
    "Boutique": "index.html", "MBoutique": "index.html",
    "MMenu": "#menu",
}

ASSETS = {p.stem: p for p in (SRC / "assets" / "img").iterdir()}
ASSETS.update({p.stem: p for p in (SRC / "assets" / "docs").iterdir()})


def asset_url(m):
    p = ASSETS.get(m.group(1))
    if not p:
        raise SystemExit(f"Image introuvable : {m.group(1)}")
    v = hashlib.sha1(p.read_bytes()).hexdigest()[:8]   # change quand la photo change : contourne le cache
    return f"assets/{p.parent.name}/{p.name}?v={v}"


def link_url(m):
    name, hash_ = m.group(1), m.group(2) or ""
    target = LINKS.get(name)
    if target is None:
        raise SystemExit(f"Lien inconnu : {name}.dc.html")
    return target if target.startswith("#") else target + hash_


def load(name):
    text = (SRC / "pages" / f"{name}.dc.html").read_text(encoding="utf-8")
    # liens et images
    text = re.sub(r"/_blob/([0-9a-f]{32})", asset_url, text)
    if name == "MMenu":
        text = text.replace('href="Mobile.dc.html" aria-label="Fermer le menu"', 'href="#close-menu" aria-label="Fermer le menu"')
    text = re.sub(r"\b([A-Za-z0-9]+)\.dc\.html(#[\w-]+)?", link_url, text)

    body = re.search(r"<x-dc>(.*)</x-dc>", text, re.S).group(1)
    helmet = ""
    hm = re.search(r"<helmet>(.*?)</helmet>", body, re.S)
    if hm:
        helmet = hm.group(1)
        body = body.replace(hm.group(0), "")
    # balises de maquette -> <template> (autorisé partout, y compris dans <select> et <tbody>)
    body = re.sub(r"<sc-for\b", "<template data-sc-for", body)
    body = re.sub(r"<sc-if\b", "<template data-sc-if", body)
    body = re.sub(r"<dc-import\b", "<template data-dc-import", body)
    body = re.sub(r"</(sc-for|sc-if|dc-import)>", "</template>", body)
    # maquettes mobiles dessinées à 390 px : on les laisse occuper tout l'écran
    body = body.replace('style="width: 390px;', 'style="width: 100%;')
    body = body.replace("min-height: 844px", "min-height: 100vh")

    sm = re.search(r'<script type="text/x-dc"[^>]*?data-props=\'([^\']*)\'[^>]*>(.*?)</script>', text, re.S)
    defaults, logic = {}, "class Component extends DCLogic {}"
    if sm:
        for k, v in json.loads(sm.group(1)).items():
            if not k.startswith("$") and isinstance(v, dict) and "default" in v:
                defaults[k] = v["default"]
        logic = sm.group(2).strip()
    styles = "\n".join(s.strip() for s in re.findall(r"<style>(.*?)</style>", helmet, re.S))
    return {"body": body.strip(), "defaults": defaults, "logic": logic, "styles": styles}


def component_block(name, c):
    if "</script" in c["logic"].lower():
        raise SystemExit(f"Script invalide dans {name}")
    return (
        f'<template id="dc-c-{name}">\n{c["body"]}\n</template>\n'
        f"<script>DC.define({json.dumps(name)}, (function () {{\n{c['logic']}\nreturn Component;\n}})(), {json.dumps(c['defaults'], ensure_ascii=False)});</script>\n"
    )


HEAD = """<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">{robots}
<link rel="canonical" href="{canon}">
<meta property="og:type" content="website">
<meta property="og:locale" content="fr_FR">
<meta property="og:site_name" content="Basket L'Isle-Jourdain · BCL &amp; USBL">
<meta property="og:url" content="{canon}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{base}assets/img/og-image.jpg">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0D1117">
<link rel="icon" href="assets/img/favicon.svg" type="image/svg+xml">
<link rel="icon" href="assets/img/favicon-48.png" type="image/png" sizes="48x48">
<link rel="apple-touch-icon" href="assets/img/apple-touch-icon.png">
{jsonld}
<link rel="stylesheet" href="assets/fonts/fonts.css">
<link rel="stylesheet" href="assets/css/site.css">
<style>
{styles}
</style>
<script src="assets/js/dc.js"></script>
<script src="assets/js/contenu.js"></script>
<script src="assets/js/forms.js" defer></script>
<script src="assets/js/ui.js" defer></script>
<script src="assets/js/carte.js" defer></script>
</head>
<body>
<div id="app">{fallback}</div>
"""


def _faq_pairs():
    """Questions-réponses de la FAQ (page Infos), pour Google."""
    src = (SRC / "pages" / "Infos.dc.html").read_text(encoding="utf-8")
    block = src[src.find("const faqRaw = ["):]
    block = block[:block.find("];")]
    return re.findall(r"\[\s*'((?:[^'\\]|\\.)*)'\s*,\s*'((?:[^'\\]|\\.)*)'\s*\]", block)


def jsonld(slug, base, canon, title):
    """Données structurées schema.org (clubs, site, FAQ, fil d'Ariane)."""
    if not base:
        return ""
    salle = {"@type": "Place", "name": "Gasco'Sports",
             "address": {"@type": "PostalAddress", "streetAddress": "33 rue de Rozès", "postalCode": "32600",
                         "addressLocality": "L'Isle-Jourdain", "addressRegion": "Occitanie", "addressCountry": "FR"},
             "geo": {"@type": "GeoCoordinates", "latitude": 43.6057, "longitude": 1.0782}}
    ffbb = {"@type": "SportsOrganization", "name": "Fédération Française de Basketball", "url": "https://www.ffbb.com"}
    insta = "https://www.instagram.com/usbl_bcl32/"
    clubs = [
        {"@type": "SportsOrganization", "@id": base + "#bcl", "name": "Basket Club Lislois", "alternateName": "BCL",
         "description": "Section féminine du basket à L'Isle-Jourdain (Gers), du mini-basket aux seniors.",
         "sport": "Basketball", "url": base + "clubs.html#bcl", "email": "bclislois32@gmail.com",
         "logo": base + "assets/img/c5c3fe201d7f7c8fa6e0dab2d91c204f.webp", "location": salle, "address": salle["address"],
         "areaServed": "L'Isle-Jourdain, Gers", "memberOf": ffbb, "sameAs": [insta]},
        {"@type": "SportsOrganization", "@id": base + "#usbl", "name": "USBL", "alternateName": ["US Basket L'Isle-Jourdain", "Les Spartiates"],
         "description": "Section masculine du basket à L'Isle-Jourdain (Gers), du mini-basket aux seniors.",
         "sport": "Basketball", "url": base + "clubs.html#usbl", "email": "leclubusbl32@gmail.com",
         "logo": base + "assets/img/bbd5c9e526a35a3f5e0473ee5c4e7bd9.webp", "location": salle, "address": salle["address"],
         "areaServed": "L'Isle-Jourdain, Gers", "memberOf": ffbb, "sameAs": [insta]},
    ]
    site = {"@type": "WebSite", "@id": base + "#site", "url": base, "name": "Basket L'Isle-Jourdain · BCL & USBL",
            "inLanguage": "fr-FR", "publisher": [{"@id": base + "#bcl"}, {"@id": base + "#usbl"}]}
    graph = [site] + clubs
    if slug != "index":
        graph.append({"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Accueil", "item": base},
            {"@type": "ListItem", "position": 2, "name": title.split(" | ")[0], "item": canon}]})
    if slug == "infos":
        clean = lambda t: t.replace("\\'", "'")
        graph.append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": clean(q), "acceptedAnswer": {"@type": "Answer", "text": clean(a)}} for q, a in _faq_pairs()]})
    data = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/")
    return f'<script type="application/ld+json">{data}</script>'


def esc(s):
    return s.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")


def build():
    # docs/data et docs/uploads sont écrits par l'espace admin : on ne les efface jamais
    KEEP = {"data", "uploads"}
    api = OUT / "admin" / "api.json"          # adresse du service admin, écrite par GitHub Actions
    api_saved = api.read_text(encoding="utf-8") if api.exists() else None
    if OUT.exists():
        for p in OUT.iterdir():
            if p.name in KEEP:
                continue
            shutil.rmtree(p) if p.is_dir() else p.unlink()
    OUT.mkdir(exist_ok=True)
    if not (OUT / "data").exists():
        shutil.copytree(SRC / "data-initial", OUT / "data")
    shutil.copytree(SRC / "assets", OUT / "assets")
    shutil.copytree(SRC / "static", OUT, dirs_exist_ok=True)
    if api_saved:
        api.parent.mkdir(exist_ok=True)
        api.write_text(api_saved, encoding="utf-8")
    comps = {n: load(n) for n in SHARED}
    base = SITE_CFG.get("url", "").rstrip("/") + "/" if SITE_CFG.get("url") else ""
    prerender = ROOT / "tools" / "prerender"
    for slug, (desk, mob, title, desc) in PAGES.items():
        d, m = load(desk), load(mob)
        styles = "\n".join(dict.fromkeys(s for s in [d["styles"], m["styles"]] if s))
        full_title = title
        fb = prerender / f"{slug}.html"
        fallback = fb.read_text(encoding="utf-8") if fb.exists() else ""
        robots = '\n<meta name="robots" content="noindex, nofollow">' if SITE_CFG.get("preview") else ""
        canon = base + ("" if slug == "index" else slug + ".html")
        html = HEAD.format(title=esc(full_title), desc=esc(desc), base=base, canon=canon, jsonld=jsonld(slug, base, canon, full_title),
                           styles=styles, fallback=fallback, robots=robots)
        for n in SHARED:
            html += component_block(n, comps[n])
        html += component_block(desk, d) + component_block(mob, m)
        html += f'<script>DC.boot({{desktop: {json.dumps(desk)}, mobile: {json.dumps(mob)}, menu: "MMenu", breakpoint: 899}});</script>\n'
        html += "</body>\n</html>\n"
        # numéro de version sur les fichiers CSS/JS : le navigateur recharge chaque nouvelle version
        def versioned(m):
            f = OUT / m.group(2)
            v = hashlib.sha1(f.read_bytes()).hexdigest()[:8] if f.exists() else "0"
            return f'{m.group(1)}="{m.group(2)}?v={v}"'
        html = re.sub(r'(src|href)="(assets/(?:js|css|fonts)/[^"?]+)"', versioned, html)
        # images hors logos : chargement différé (pages plus rapides, meilleur score Google)
        html = re.sub(r'<img(?![^>]*\bloading=)(?![^>]*alt="Logo)', '<img loading="lazy" decoding="async"', html)
        (OUT / f"{slug}.html").write_text(html, encoding="utf-8")
    # nom de domaine
    if SITE_CFG.get("domain"):
        (OUT / "CNAME").write_text(SITE_CFG["domain"] + "\n", encoding="utf-8")
        today = __import__("datetime").date.today().isoformat()
        urls = "".join(f"<url><loc>{base}{'' if s == 'index' else s + '.html'}</loc><lastmod>{today}</lastmod>"
                       f"<priority>{'1.0' if s == 'index' else '0.8' if s in ('infos', 'equipes', 'matchs') else '0.6'}</priority></url>" for s in PAGES)
        (OUT / "sitemap.xml").write_text(
            f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n', encoding="utf-8")
        (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nDisallow: /admin/\nSitemap: {base}sitemap.xml\n", encoding="utf-8")
    # page 404 : chemins absolus selon l'adresse du site
    bp = SITE_CFG.get("basePath") or "/"
    p404 = OUT / "404.html"
    p404.write_text(p404.read_text(encoding="utf-8").replace('href="/', f'href="{bp}'), encoding="utf-8")
    if SITE_CFG.get("preview"):
        # préversion : interdit l'indexation par les moteurs de recherche
        (OUT / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
        p404.write_text(p404.read_text(encoding="utf-8").replace("<meta charset=\"utf-8\">", "<meta charset=\"utf-8\">\n<meta name=\"robots\" content=\"noindex, nofollow\">"), encoding="utf-8")
    print(f"Site construit dans {OUT} ({len(PAGES)} pages)")


if __name__ == "__main__":
    build()
