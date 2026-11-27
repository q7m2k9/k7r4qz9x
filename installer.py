#!/usr/bin/env python3
"""Installe ou met à jour le Studio HV (Windows et Mac). Ne remplace ni ne supprime jamais un fichier de la cliente.
  python installer.py --studio <dossier du studio> [--pimpe <paquet MVT Pimpé extrait> --lien-pimpe <adresse>] [--sans-outils]
"""
import argparse, datetime, importlib.util, os, platform, shutil, subprocess, sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
DOSSIERS = ["0. Media", "1. BrandKit", "2. Inspirations", "3. Storyboard", "4. Ressources", "5. Montage", "6. Publication"]

ap = argparse.ArgumentParser()
ap.add_argument("--studio", default=str(Path.home() / "Documents" / "studioHV"))
ap.add_argument("--pimpe", help="dossier extrait du paquet MVT Pimpé")
ap.add_argument("--lien-pimpe", help="adresse GitHub reçue pour MVT Pimpé")
ap.add_argument("--sans-outils", action="store_true", help="copie les fichiers sans installer les outils")
a = ap.parse_args()
S = Path(a.studio).expanduser().resolve()
if S == ICI:
    sys.exit("Le studio doit être un autre dossier que le paquet téléchargé.")


def copier(src, dst, remplacer):
    """Copie un fichier ou un dossier. remplacer=False : on ne touche à rien d'existant."""
    if not src.exists():
        return
    for f in ([src] if src.is_file() else [p for p in src.rglob("*") if p.is_file()]):
        c = dst if src.is_file() else dst / f.relative_to(src)
        if c.exists() and not remplacer:
            continue
        c.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, c)


for d in DOSSIERS:
    (S / d).mkdir(parents=True, exist_ok=True)

# Sauvegarde avant mise à jour
if (S / ".claude/skills").exists():
    sauve = S / ".claude/sauvegarde-mise-a-jour" / datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    shutil.copytree(S / ".claude/skills", sauve / "skills")
    copier(S / "CLAUDE.md", sauve / "CLAUDE.md", True)

# Liens enregistrés chez la cliente : conservés
liens = {}
for nom in ("mise-a-jour", "mise-a-jour-pimpe"):
    f = S / ".claude/skills" / nom / "depot.txt"
    if f.exists() and f.read_text(encoding="utf-8").strip().count("/") >= 4:
        liens[f] = f.read_text(encoding="utf-8")

copier(ICI / ".claude/skills", S / ".claude/skills", True)
copier(ICI / "CLAUDE.md", S / "CLAUDE.md", True)
for f, texte in liens.items():
    f.write_text(texte, encoding="utf-8")

# Fichiers de départ : seulement ce qui manque
for d in ("0. Media", "1. BrandKit", "2. Inspirations", "4. Ressources"):
    copier(ICI / d, S / d, False)
motion = S / ".claude/skills/studiohv/motion"
copier(motion / "style-hv-officiel.json", S / "1. BrandKit/style-hv.json", False)
# Pages livrées par le studio (aucun choix de la cliente n'y est enregistré)
copier(S / ".claude/skills/brandkit/brandkit-template.html", S / "1. BrandKit/brandkit.html", True)
copier(S / ".claude/skills/studiohv/choix-style-template.html", S / "1. BrandKit/choix-style.html", True)
apercu = S / ".claude/studio/apercu"
apercu.mkdir(parents=True, exist_ok=True)
copier(S / "0. Media/Erika.png", apercu / "Erika.png", False)
copier(S / "4. Ressources/Background Motion Design.png", apercu / "Background Motion Design.png", False)

# MVT Pimpé
if a.pimpe:
    P = Path(a.pimpe).resolve()
    if not (P / "bump/effets.md").exists():
        sys.exit("Paquet MVT Pimpé incomplet : rien n'a été débloqué.")
    copier(P / "bump/effets.md", S / ".claude/skills/effet/bump/effets.md", True)
    copier(P / "modeles/style-minimaliste.json", motion / "style-minimaliste.json", True)
    copier(P / "1. BrandKit", S / "1. BrandKit", False)
    for f in (P / "moteur-visuel").rglob("*"):
        if f.is_file():
            r = f.relative_to(P / "moteur-visuel")
            copier(f, S / ".claude/studio/styles/visuel" / r, r.parts[0] != "montages")
    (S / ".claude/skills/effet/bump/active.js").write_text("window.HV_STYLES_VIP = true;\n", encoding="utf-8")
    if a.lien_pimpe:
        (S / ".claude/skills/mise-a-jour-pimpe/depot.txt").write_text(a.lien_pimpe.strip().rstrip("/") + "\n", encoding="utf-8")
    print("MVT Pimpé : installé.")

print("Fichiers du studio : OK ->", S)
if a.sans_outils:
    sys.exit(0)

# Outils
paquets = {"whisper": "openai-whisper", "yt_dlp": "yt-dlp", "cv2": "opencv-python", "docx": "python-docx",
           "PIL": "pillow", "numpy": "numpy", "playwright": "playwright"}
manque = [p for m, p in paquets.items() if importlib.util.find_spec(m) is None]
if not shutil.which("ffmpeg"):
    manque.append("static-ffmpeg") if importlib.util.find_spec("static_ffmpeg") is None else None


def pip(liste):
    cmd = [sys.executable, "-m", "pip", "install", *liste]
    if subprocess.run(cmd).returncode != 0:
        # Mac avec Python géré par le système (Homebrew)
        subprocess.run(cmd + ["--user", "--break-system-packages"], check=True)


if manque:
    pip(manque)
subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], check=True)
importlib.invalidate_caches()

if not shutil.which("ffmpeg"):
    if platform.system() == "Windows" and shutil.which("winget"):
        subprocess.run(["winget", "install", "-e", "--id", "Gyan.FFmpeg", "--accept-source-agreements", "--accept-package-agreements"])
    elif shutil.which("brew"):
        subprocess.run(["brew", "install", "ffmpeg"])

absents = [m for m in paquets if subprocess.run([sys.executable, "-c", "import " + m]).returncode != 0]
if absents:
    sys.exit("Outils manquants : " + ", ".join(absents))
if not shutil.which("ffmpeg"):
    sys.exit("ffmpeg n'est pas encore visible. Ferme et rouvre Claude, puis relance. Sur Mac sans Homebrew : "
             "python3 -m static_ffmpeg -version, puis ajouter son dossier au PATH.")
(S / ".claude/studio/studiopret.txt").write_text("%s %s\n" % (datetime.date.today(), platform.system()), encoding="utf-8")
print("Studio HV prêt.")
