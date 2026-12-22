"""Lit les flux RSS et écrit un news.json par page. Aucune dépendance.

sources.json       -> site/        (première app)
sources-sport.json -> site/sport/  (deuxième app : mêmes écrans, autres journaux)
"""
import functools, html, json, re, shutil, sys, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

ICI = Path(__file__).parent
SITE = ICI / "site"
PAGES = [("sources.json", SITE), ("sources-sport.json", SITE / "sport")]
COMMUNS = ["index.html", "sw.js", "manifest.json", "icone-192.png", "icone-512.png"]


@functools.lru_cache(maxsize=None)  # un flux commun aux deux pages n'est lu qu'une fois
def telecharger(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (lecteur RSS personnel)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read()


def local(el):
    return el.tag.rsplit("}", 1)[-1]  # ignore l'espace de noms XML


def texte(item, nom):
    for el in item:
        if el.tag == nom:
            return html.unescape(re.sub(r"<[^>]+>", "", el.text or "")).strip()
    return ""


def image(item):
    """Cherche la plus grande image : media:content, enclosure, puis <img>."""
    choix = []
    for el in item.iter():
        if local(el) in ("content", "enclosure", "thumbnail") and el.get("url"):
            genre = el.get("type") or el.get("medium") or ""
            if genre and not genre.startswith("image"):
                continue
            largeur = el.get("width") or "0"
            choix.append((int(largeur) if largeur.isdigit() else 0, el.get("url")))
    if choix:
        url = max(choix, key=lambda c: c[0])[1]
    else:
        brut = " ".join(el.text or "" for el in item)
        m = re.search(r"<img[^>]+src=[\"']([^\"']+)", brut)
        url = html.unescape(m.group(1)) if m else ""
    url = re.sub(r"^http://", "https://", url)
    return url if url.startswith("https://") else ""


def lire_date(s):
    try:
        d = parsedate_to_datetime(s)
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def contient(phrase, mots):
    phrase = phrase.lower().replace("’", "'")
    return any(re.search(r"\b" + re.escape(m) + r"\b", phrase) for m in mots)


def lire_flux(contenu, source, exclus, maximum, mots=()):
    """mots : si la liste est remplie, on ne garde que les articles qui en citent un."""
    maintenant, articles = datetime.now(timezone.utc), []
    for item in ET.fromstring(contenu).iter("item"):
        titre, lien = texte(item, "title"), texte(item, "link")
        if not titre or not lien.startswith(("https://", "http://")):
            continue
        themes = titre + " " + " ".join(el.text or "" for el in item if el.tag == "category")
        if contient(themes, exclus):
            continue
        if mots and not contient(themes + " " + texte(item, "description"), mots):
            continue
        d = lire_date(texte(item, "pubDate"))
        articles.append({"titre": titre, "lien": lien, "source": source, "image": image(item),
                         "date": min(d, maintenant).astimezone(timezone.utc).isoformat() if d else ""})
    articles.sort(key=lambda a: a["date"], reverse=True)
    return articles[:maximum]


def construire(fichier, dossier):
    print(f"--- {fichier}")
    cfg = json.loads((ICI / fichier).read_text("utf-8"))
    rubriques, ok = [], 0
    for rub in cfg["rubriques"]:
        articles, vus = [], set()
        for f in rub["flux"]:
            try:
                recus = lire_flux(telecharger(f["url"]), f["source"], cfg["mots_exclus"],
                                  f.get("max", cfg["max_par_flux"]),
                                  f.get("mots", ()))
            except Exception as e:  # un journal en panne ne doit pas bloquer les autres
                print(f"ECHEC  {f['source']} {f['url']} : {e}")
                continue
            print(f"OK     {f['source']} ({rub['nom']}) : {len(recus)} articles, "
                  f"{sum(bool(a['image']) for a in recus)} avec photo")
            ok += bool(recus)
            for a in recus:
                cle = a["lien"].split("?")[0].split("#")[0]
                if cle not in vus and a["titre"].lower() not in vus:
                    vus |= {cle, a["titre"].lower()}
                    articles.append(a)
        articles.sort(key=lambda a: a["date"], reverse=True)
        if articles:
            rubriques.append({"id": rub["id"], "nom": rub["nom"], "articles": articles})
    if not ok:
        sys.exit("Aucun flux n'a répondu : on garde la version déjà en ligne.")
    dossier.mkdir(exist_ok=True)
    if dossier != SITE:
        for nom in COMMUNS:
            shutil.copy(SITE / nom, dossier / nom)
    (dossier / "news.json").write_text(json.dumps(
        {"maj": datetime.now(timezone.utc).isoformat(), "rubriques": rubriques}, ensure_ascii=False), "utf-8")


def main():
    for fichier, dossier in PAGES:
        construire(fichier, dossier)


if __name__ == "__main__":
    main()
