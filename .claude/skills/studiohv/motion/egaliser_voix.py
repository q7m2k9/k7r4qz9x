#!/usr/bin/env python3
"""Egalise les voix d'une video de base : un gain FIXE par passage (aucune compression, voix naturelle).
Usage : python egaliser_voix.py <entree.mp4> <sortie.mp4> "0,5.6,7.2,..." ["5.6=-6"]   (debut de chaque passage en secondes; gains imposes)"""
import subprocess, sys
import numpy as np
SR = 48000
src, dst, coupes = sys.argv[1], sys.argv[2], [float(x) for x in sys.argv[3].split(",")]
x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, dtype=np.float32).reshape(-1, 2).copy()
bornes = sorted({int(t * SR) for t in coupes if 0 <= t * SR < len(x)} | {0, len(x)})
def niveau(seg):
    """niveau de la parole : RMS des tranches de 50 ms les plus fortes (ignore silences et souffle)"""
    n = SR // 20; m = len(seg) // n
    if m < 2: return None
    r = np.sqrt((seg[:m * n].mean(axis=1).reshape(m, n) ** 2).mean(axis=1))
    r = r[r > max(r.max() * 0.2, 1e-3)]
    return 20 * np.log10(np.sqrt((r ** 2).mean())) if len(r) >= 3 else None
L = [niveau(x[a:b]) for a, b in zip(bornes, bornes[1:])]
cible = float(np.median([v for v in L if v is not None]))
G = []
for (a, b), v in zip(zip(bornes, bornes[1:]), L):
    g = 0.0 if v is None else float(np.clip(cible - v, -14, 8))
    pic = 20 * np.log10(max(float(np.abs(x[a:b]).max()), 1e-9))
    g = min(g, max(0.0, -1.0 - pic)) if g > 0 else g   # jamais de saturation
    G.append(g)
# gains imposés (ex. garder un cri de joie vivant) : 4e argument "5.6=-6"
imposes = dict((int(float(a) * SR), float(b)) for a, b in (v.split("=") for v in (sys.argv[4].split(",") if len(sys.argv) > 4 else [])))
G = [imposes.get(a, g) for a, g in zip(bornes, G)]
courbe = np.ones(len(x), dtype=np.float32)
for (a, b), g in zip(zip(bornes, bornes[1:]), G): courbe[a:b] = 10 ** (g / 20)
k = int(0.03 * SR)                                       # passage doux de 30 ms entre deux gains
c = np.convolve(np.pad(courbe, (k, k), mode="edge"), np.ones(k) / k, mode="same")[k:-k]
y = (x * c[:, None]).astype("<f4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", dst], input=y.tobytes(), check=True)
apres = [niveau(y[a:b]) for a, b in zip(bornes, bornes[1:])]
f = lambda l: " ".join("--" if v is None else "%.1f" % v for v in l)
print("avant :", f(L)); print("gains :", f(G)); print("apres :", f(apres))
