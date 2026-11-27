#!/usr/bin/env python3
"""Couleurs de la cliente dans la VIDÉO (jamais dans l'interface du Studio HV, qui est figée).

Remplace, dans la page d'aperçu générée (.claude/studio/apercu-motion.html), les couleurs de la palette Haute Visibilité
par celles du Brand Kit de la cliente (1. BrandKit/brandkit.json) :
  principale -> brun (titres, puces, cartes)      secondaire -> sable et crème      accent -> turquoise
Le contour brun foncé et les teintes claires sont calculés à partir des couleurs de la cliente.
Sans effet si le Brand Kit est absent ou si ses couleurs sont celles de HV.

Usage : python palette.py --html ".claude/studio/apercu-motion.html" --brandkit "1. BrandKit/brandkit.json" [--sortie fichier.html]
"""
import argparse, json, re, sys

HV = {"principale": "#a66932", "secondaire": "#f2e0ca", "accent": "#0097b2"}


def hex_rgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def melange(h, vers, k):
    """k = part de la couleur cible (0 à 1)."""
    a = hex_rgb(h); b = hex_rgb(vers)
    return "#%02x%02x%02x" % tuple(round(a[i] * (1 - k) + b[i] * k) for i in range(3))


def table(c):
    P, S, A = c["principale"], c["secondaire"], c["accent"]
    return {
        "#a66932": P,                              # brun
        "#4a3427": melange(P, "#000000", 0.55),    # contour brun foncé
        "#0097b2": A,                              # turquoise de la marque
        "#58dce0": melange(A, "#ffffff", 0.45),    # turquoise clair (mots clés, contours)
        "#29bfd4": melange(A, "#ffffff", 0.20),
        "#f2e0ca": S,                              # sable
        "#f5f0e4": melange(S, "#ffffff", 0.55),    # crème
        "#e0c9a8": melange(S, "#000000", 0.10),
    }


def appliquer(html, brandkit):
    c = (brandkit or {}).get("couleurs") or {}
    cl = {k: (c.get(k) or HV[k]).lower() for k in HV}
    if all(cl[k] == HV[k] for k in HV):
        return html, 0
    # Seules les zones de la VIDÉO sont recolorées : styles des éléments animés et dessin de la vidéo.
    # L'en-tête, les panneaux, les boutons et les polices du Studio HV ne changent jamais.
    n = 0
    for debut, fin in (("/* ---------- éléments animés", "body.rendu{"), ("\nconst D=", "/* ---------- zone sûre Facebook")):
        i = html.find(debut)
        j = html.find(fin, i + 1)
        if i < 0 or j < 0:
            raise RuntimeError("Zone vidéo introuvable dans la page : couleurs non appliquées.")
        zone = html[i:j]
        for avant, apres in table(cl).items():
            zone, k = re.subn("(?i)" + re.escape(avant) + "(?![0-9a-f])", apres, zone)
            n += k
        html = html[:i] + zone + html[j:]
    return html, n


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", required=True); ap.add_argument("--brandkit", required=True); ap.add_argument("--sortie", default="")
    a = ap.parse_args()
    try:
        bk = json.load(open(a.brandkit, encoding="utf-8"))
    except Exception:
        print("Aucun Brand Kit lisible : couleurs HV conservées."); sys.exit(0)
    html = open(a.html, encoding="utf-8").read()
    out, n = appliquer(html, bk)
    open(a.sortie or a.html, "w", encoding="utf-8").write(out)
    print("couleurs de la cliente appliquées (%d remplacements)" % n if n else "couleurs HV conservées (rien à changer)")
