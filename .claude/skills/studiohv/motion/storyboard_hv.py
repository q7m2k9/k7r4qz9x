#!/usr/bin/env python3
"""Storyboard PDF officiel du Studio HV. SON APPARENCE EST FIGÉE : polices Poppins et palette Haute Visibilité,
quel que soit le Brand Kit de la cliente (seules les images de la vidéo montrent ses polices et ses couleurs).
Ne JAMAIS ajouter de paramètre de police ou de couleur à ce fichier.

generer(sortie_pdf, style, video, directives, plans)
  directives : [(titre, [puce, ...]), ...]  -> page 1
  plans      : [dict(image=PIL.Image 1080x1920, titre, t0, t1, texte, visuel, effet, sons), ...]  -> 2 par page
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

POLICES = Path(__file__).resolve().parent / "polices"
BRUN, CREME, TURQ, NOIR, GRIS, BLANC = "#a66932", "#f5f0e4", "#0097b2", "#1d1d1d", "#6f6a63", "#ffffff"
W, H = 1654, 2339


def _f(n, g="Regular"):
    return ImageFont.truetype(str(POLICES / ("Poppins-%s.ttf" % g)), n)


def _texte(d, x, y, s, f, coul, larg, pas=1.45):
    for par in s.split("\n"):
        ligne = ""
        for m in par.split(" "):
            essai = (ligne + " " + m).strip()
            if ligne and d.textlength(essai, font=f) > larg:
                d.text((x, y), ligne, font=f, fill=coul); y += int(f.size * pas); ligne = m
            else:
                ligne = essai
        d.text((x, y), ligne, font=f, fill=coul); y += int(f.size * pas)
    return y


def _temps(t):
    return "%d:%04.1f" % (t // 60, t % 60)


def generer(sortie, style, video, directives, plans):
    pages = []
    im = Image.new("RGB", (W, H), CREME); d = ImageDraw.Draw(im); pages.append(im)
    d.rectangle([0, 0, W, 200], fill=BRUN)
    d.text((80, 40), "STORYBOARD  -  " + style.upper(), font=_f(56, "ExtraBold"), fill=BLANC)
    d.text((80, 126), "%s  |  1080 x 1920, 30 i/s  |  Directives principales" % video, font=_f(32), fill=BLANC)
    y = 248
    for titre, puces in directives:
        d.text((80, y), titre.upper(), font=_f(30, "Bold"), fill=BRUN); y += 52
        for p in puces:
            d.ellipse([84, y + 14, 100, y + 30], fill=TURQ)
            y = _texte(d, 122, y, p, _f(28), NOIR, W - 200) + 4
        y += 14
    d.text((80, H - 80), "Interne : ne se publie pas.", font=_f(24), fill=GRIS)
    if y > H - 110:
        raise RuntimeError("Page 1 trop longue : raccourcir les directives.")

    for i in range(0, len(plans), 2):
        im = Image.new("RGB", (W, H), CREME); d = ImageDraw.Draw(im); pages.append(im)
        d.rectangle([0, 0, W, 96], fill=BRUN)
        d.text((66, 26), "STORYBOARD  -  %s  -  %s" % (style.upper(), video.upper()), font=_f(32, "ExtraBold"), fill=BLANC)
        for k in range(i, min(i + 2, len(plans))):
            p = plans[k]; y = 132 + (k - i) * 1100
            im.paste(p["image"].convert("RGB").resize((576, 1024), Image.LANCZOS), (70, y + 4))
            d.rectangle([66, y, 649, y + 1031], outline=BRUN, width=4)
            x = 700
            d.ellipse([x, y, x + 88, y + 88], fill=TURQ)
            d.text((x + 44, y + 44), str(k + 1), font=_f(38, "ExtraBold"), fill=BLANC, anchor="mm")
            yy = _texte(d, x + 110, y + 2, p["titre"], _f(36, "Bold"), BRUN, W - x - 170, 1.3)
            d.text((x + 110, yy), "%s  à  %s" % (_temps(p["t0"]), _temps(p["t1"])), font=_f(28), fill=GRIS)
            yy = max(yy + 70, y + 125)
            for lab, cle in (("Texte à l'écran", "texte"), ("Visuel", "visuel"), ("Effet", "effet"), ("Sons", "sons")):
                d.text((x, yy), lab.upper(), font=_f(24, "Bold"), fill=TURQ)
                yy = _texte(d, x, yy + 38, p[cle], _f(27), NOIR, W - x - 70) + 26
    Path(sortie).parent.mkdir(parents=True, exist_ok=True)
    pages[0].save(sortie, save_all=True, append_images=pages[1:], resolution=200)
    return pages
