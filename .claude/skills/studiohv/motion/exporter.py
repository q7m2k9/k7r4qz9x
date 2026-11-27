#!/usr/bin/env python3
"""Export final du Studio HV : vidéo de base + animations (Playwright, sans serveur) + sons calibrés (FFmpeg).

Usage :
  python exporter.py normaliser "<nom>_base.mp4"   (voix de la base à -14 LUFS, avant l'aperçu)
  python exporter.py --html ".claude/studio/apercu-motion.html" --base ".claude/studio/apercu/<nom>_base.mp4" \
         --sortie "6. Publication/<nom>-FINAL.mp4" --tmp <dossier temporaire> [--filtre "hue=h=0,eq=..."] [--tsl '{"rouge":{"h":10,"s":20,"l":0}}'] [--processus 4]

Audio (Style HV, 1. BrandKit/style-hv.json > audio) :
  - la voix reste NATURELLE (aucune compression ni normalisation, sauf si --lufs est donné);
  - les effets utilisent exactement les niveaux de l'aperçu (gain de la page), avec un fondu d'entrée et de sortie de 0,05 s;
  - musique de fond (s'il y en a) : -28 dB.
IMPORTANT : n'exporter QUE si la cliente l'a demandé explicitement (le drapeau --ok-de-la-cliente le rappelle).
Les moments et la durée des sons viennent de la page elle-même (window.hvMarks), donc l'export est identique à l'aperçu.
"""
import argparse, json, math, os, re, shutil, subprocess, sys
from multiprocessing import Pool
from pathlib import Path

SR = 48000
LUFS_VOIX = -14.0
FADE = 0.05

# ---------- couleurs ciblées (TSL) : même calcul que la page (shader WebGL de apercu-template.html) ----------
COUL = [("rouge", 0, 30), ("orange", 30, 30), ("jaune", 60, 30), ("vert", 120, 60), ("ciel", 195, 45), ("bleu", 240, 40), ("mauve", 280, 40), ("rose", 330, 30)]


def tsl_appliquer(rgb, T):
    """rgb : tableau (..., 3) de 0 à 1. T : {couleur: {h, s, l}} avec des curseurs de -100 à 100."""
    import numpy as np
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx = np.maximum(r, np.maximum(g, b)); mn = np.minimum(r, np.minimum(g, b))
    l = (mx + mn) / 2; d = mx - mn
    s = np.where(d > 1e-5, d / np.maximum(1 - np.abs(2 * l - 1), 1e-5), 0.0)
    dd = np.where(d > 1e-5, d, 1.0)
    h = np.where(mx == r, np.mod((g - b) / dd, 6.0), np.where(mx == g, (b - r) / dd + 2, (r - g) / dd + 4)) * 60.0
    h = np.where(d > 1e-5, h, 0.0)
    W = np.zeros_like(h); H = np.zeros_like(h); S = np.zeros_like(h); L = np.zeros_like(h)
    for nom, c, hw in COUL:
        x = T.get(nom) or {}
        w = np.maximum(0.0, 1 - np.abs(np.mod(h - c + 180, 360) - 180) / hw); w = w * w * (3 - 2 * w)
        W += w; H += w * x.get("h", 0) * 0.6; S += w * x.get("s", 0) / 100; L += w * x.get("l", 0) / 100
    n = np.where(W > 1, W, 1.0); H /= n; S /= n; L /= n
    t = np.clip((s - 0.05) / 0.2, 0, 1); gate = t * t * (3 - 2 * t)
    h2 = np.mod(h + gate * H, 360.0); s2 = np.clip(s * (1 + gate * S), 0, 1); l2 = np.clip(l + gate * L * 0.3, 0, 1)
    c_ = (1 - np.abs(2 * l2 - 1)) * s2; hp = h2 / 60.0; xx = c_ * (1 - np.abs(np.mod(hp, 2) - 1)); m = l2 - c_ / 2
    z = np.zeros_like(c_); i = np.floor(hp).astype(int) % 6
    R = np.choose(i, [c_, xx, z, z, xx, c_]); G = np.choose(i, [xx, c_, c_, xx, z, z]); B = np.choose(i, [z, z, xx, c_, c_, xx])
    return np.stack([R + m, G + m, B + m], axis=-1)


def tsl_lut(T, chemin, N=49):
    """Écrit une table de couleurs 3D (.cube) qui applique les couleurs ciblées; FFmpeg l'applique avec lut3d."""
    import numpy as np
    ax = np.linspace(0, 1, N)
    B, G, R = np.meshgrid(ax, ax, ax, indexing="ij")          # le rouge varie le plus vite dans un .cube
    out = tsl_appliquer(np.stack([R, G, B], axis=-1).reshape(-1, 3), T)
    with open(chemin, "w") as f:
        f.write("TITLE TSL_HV\nLUT_3D_SIZE %d\n" % N)
        np.savetxt(f, np.clip(out, 0, 1), fmt="%.5f")


def echapper_chemin(c):
    return "'" + str(Path(c).resolve()).replace(chr(92), "/").replace(":", chr(92) + ":") + "'"


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def lancer_navigateur(p):
    for canal in ("chrome", "msedge", None):
        try:
            return p.chromium.launch(channel=canal) if canal else p.chromium.launch()
        except Exception:
            continue
    raise RuntimeError("Aucun navigateur trouvé (Chrome ou Edge).")


def url_rendu(html, t):
    return Path(html).resolve().as_uri() + "?rendu=1&t=%s" % t


def travailleur(args):
    html, dossier, indices, fps = args
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = lancer_navigateur(p)
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        pg.goto(url_rendu(html, 0)); pg.wait_for_timeout(800)
        for i in indices:
            pg.evaluate("async t=>{window.hvRender(t);await window.hvWait()}", i / fps)
            pg.screenshot(path=os.path.join(dossier, "f%04d.png" % (i + 1)), omit_background=True)
        b.close()
    return len(indices)


def lire_page(html):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = lancer_navigateur(p)
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        pg.goto(url_rendu(html, 0)); pg.wait_for_timeout(800)
        info = pg.evaluate("({marks:window.hvMarks,snd:window.hvSND,duree:window.hvDuree})")
        # CONTRÔLE DE SÉCURITÉ : la page de rendu doit remplir exactement le plan 1080x1920 à partir du coin (0, 0)
        r = pg.evaluate("(()=>{const q=document.querySelector('#stage').getBoundingClientRect();return [q.left,q.top,q.width,q.height]})()")
        if [round(x) for x in r] != [0, 0, 1080, 1920]:
            raise RuntimeError("Page de rendu mal placée (stage = %s) : les animations seraient décalées. Export annulé." % r)
        pls = pg.evaluate("(()=>{const D=window.hvD;if(!D)return [];const r=[];if(D.plein)r.push([D.plein.t0,D.plein.t1]);(D.pleins||[]).forEach(P=>r.push([P.t0,P.t1]));return r})()")
        for pl in pls:  # chaque Motion plein écran doit couvrir tout le plan : les 4 coins doivent être opaques
            import io
            from PIL import Image
            pg.evaluate("async t=>{window.hvRender(t);await window.hvWait()}", (pl[0] + pl[1]) / 2 - 0.2)
            im = Image.open(io.BytesIO(pg.screenshot(omit_background=True))).convert("RGBA")
            for xy in ((0, 0), (1079, 0), (0, 1919), (1079, 1919), (540, 3)):
                if im.getpixel(xy)[3] < 250:
                    raise RuntimeError("Le Motion plein écran ne couvre pas tout le plan (pixel %s transparent). Export annulé." % (xy,))
        b.close()
    return info


def decoder(f):
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).copy()


def normaliser_voix(base, sortie_wav):
    """Voix à -14 LUFS : compression douce de la parole, puis loudnorm en 2 passes (mesure puis gain exact). Retourne la mesure avant."""
    comp = Path(str(sortie_wav) + ".comp.wav")
    r = sh(["ffmpeg", "-v", "error", "-y", "-i", str(base), "-vn", "-af", "acompressor=threshold=0.04:ratio=6:attack=3:release=100:makeup=6", "-ar", str(SR), "-ac", "2", str(comp)])
    if r.returncode:
        raise RuntimeError(r.stderr)
    a = sh(["ffmpeg", "-hide_banner", "-i", str(comp), "-af", "loudnorm=I=%s:TP=-1.5:LRA=7:print_format=json" % LUFS_VOIX, "-f", "null", "-"]).stderr
    m = json.loads(a[a.rindex("{"):a.rindex("}") + 1])
    f2 = ("loudnorm=I=%s:TP=-1.5:LRA=7:measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s:linear=true"
          % (LUFS_VOIX, m["input_i"], m["input_tp"], m["input_lra"], m["input_thresh"], m["target_offset"]))
    r = sh(["ffmpeg", "-v", "error", "-y", "-i", str(comp), "-af", f2, "-ar", str(SR), "-ac", "2", str(sortie_wav)])
    os.remove(comp)
    if r.returncode:
        raise RuntimeError(r.stderr)
    return m


def mesure_lufs(f):
    a = sh(["ffmpeg", "-hide_banner", "-i", str(f), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", a)[-1]
    tp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", a)[-1]
    return float(i), float(tp)


def piste_effets(info, dossier_sons, sortie_raw):
    import numpy as np
    duree = info["duree"]
    track = np.zeros((int(duree * SR) + SR, 2), dtype=np.float32)
    cache = {}
    rapport = []
    for m in sorted(info["marks"], key=lambda x: x["t"]):
        S = info["snd"][m["k"]]
        if S["f"] not in cache:
            cache[S["f"]] = decoder(Path(dossier_sons) / (S["f"] + ".mp3"))
        buf = cache[S["f"]]
        dur_f = len(buf) / SR
        off = S.get("off", 0) or 0
        debut = (m["t"] - (S.get("fin") or dur_f)) if m.get("end") else (m["t"] - (S.get("lead") or 0))
        if debut < 0:
            off += -debut; debut = 0
        longueur = m.get("dur") or (dur_f - off)
        seg = buf[int(off * SR): int((off + longueur) * SR)].copy()
        n = len(seg)
        if n < 8:
            continue
        f = min(int(FADE * SR), n // 2)
        seg[:f] *= np.linspace(0, 1, f)[:, None]
        seg[n - f:] *= np.linspace(1, 0, f)[:, None]
        seg *= float(S.get("g", 0.1))                      # niveau du Style HV (identique à l'aperçu)
        i0 = int(debut * SR)
        fin = min(len(track), i0 + n)
        track[i0:fin] += seg[:fin - i0]
        rapport.append((round(debut, 2), S["f"], round(longueur, 2)))
    track[:int(duree * SR) + SR].astype("<f4").tofile(sortie_raw)
    return rapport, float(20 * math.log10(max(float(abs(track).max()), 1e-9)))


def normaliser_base(mp4):
    """Remplace la voix de la vidéo de base par une voix à -14 LUFS (à faire avant l'aperçu, pour que l'aperçu sonne comme l'export)."""
    mp4 = Path(mp4); wav = mp4.with_suffix(".voix14.wav"); tmpf = mp4.with_suffix(".norm.mp4")
    normaliser_voix(mp4, wav)
    r = sh(["ffmpeg", "-v", "error", "-y", "-i", str(mp4), "-i", str(wav), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(tmpf)])
    if r.returncode:
        raise RuntimeError(r.stderr)
    os.replace(tmpf, mp4); os.remove(wav)
    print("voix normalisée :", mesure_lufs(mp4))


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "normaliser":
        return normaliser_base(sys.argv[2])
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", required=True); ap.add_argument("--base", required=True); ap.add_argument("--sortie", required=True)
    ap.add_argument("--tmp", required=True); ap.add_argument("--filtre", default=""); ap.add_argument("--tsl", default=""); ap.add_argument("--volume", type=float, default=100.0, help="volume des sons en % (100 = niveaux du Style HV)"); ap.add_argument("--voix", type=float, default=100.0, help="volume de la voix en % (100 = voix de la base)"); ap.add_argument("--processus", type=int, default=4)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--lufs", type=float, default=None, help="optionnel : normaliser la voix (non recommandé)")
    ap.add_argument("--ok-de-la-cliente", action="store_true", help="obligatoire : la cliente a demandé l'export")
    a = ap.parse_args()
    if not a.ok_de_la_cliente:
        print("Export refusé : la cliente doit d'abord demander l'export (ajouter --ok-de-la-cliente seulement dans ce cas)."); sys.exit(2)
    tmp = Path(a.tmp); tmp.mkdir(parents=True, exist_ok=True)
    frames = tmp / "ov"; shutil.rmtree(frames, ignore_errors=True); frames.mkdir()
    sons = Path(__file__).resolve().parent / "sons"
    info = lire_page(a.html)
    n = int(round(info["duree"] * a.fps))
    print("images à produire :", n, flush=True)
    # 1. animations image par image (fond transparent)
    k = max(1, a.processus)
    with Pool(k) as pool:
        pool.map(travailleur, [(a.html, str(frames), list(range(j, n, k)), a.fps) for j in range(k)])
    # 2. voix à -14 LUFS
    voix = tmp / "voix.wav"
    if a.lufs is not None:
        avant = normaliser_voix(a.base, voix)
    else:  # voix d'origine, sans aucun traitement
        r0 = sh(["ffmpeg", "-v", "error", "-y", "-i", str(a.base), "-vn", "-ar", str(SR), "-ac", "2", str(voix)])
        if r0.returncode: raise RuntimeError(r0.stderr)
        avant = {"input_i": "naturelle"}
    # 3. effets à -26 dB de crête
    raw = tmp / "sfx.raw"
    rapport, crete_piste = piste_effets(info, sons, raw)
    # 4. assemblage final
    pre = ""
    if a.tsl:  # couleurs ciblées : table de couleurs 3D appliquée avant le filtre lumière (même ordre que l'aperçu)
        cube = tmp / "tsl.cube"; tsl_lut(json.loads(a.tsl), cube)
        pre = "lut3d=file=" + echapper_chemin(cube) + ":interp=trilinear,"
    filtre_v = ("[0:v]" + pre + (a.filtre + "," if a.filtre else "") + "format=yuv420p[b];[b][2:v]overlay=0:0:format=auto,format=yuv420p[v]")
    # L'audio est mixé À PART (fichier wav), puis simplement ajouté à la vidéo : un filtre vidéo lourd (couleurs ciblées)
    # ne peut ainsi jamais faire perdre ou décaler des morceaux de son (bogue de la V2 : « ON conti-nue »).
    mix = tmp / "mix.wav"
    fa = "[0:a]volume=" + str(round(a.voix / 100, 3)) + "[vx];[1:a]volume=" + str(round(a.volume / 100, 3)) + "[fx];[vx][fx]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.89:level=disabled[a]"
    ra = sh(["ffmpeg", "-v", "error", "-y", "-i", str(voix), "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(raw), "-filter_complex", fa,
             "-map", "[a]", "-t", "%.3f" % info["duree"], "-ar", str(SR), "-ac", "2", str(mix)])
    if ra.returncode: raise RuntimeError(ra.stderr)
    sortie = Path(a.sortie); sortie.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", a.base, "-i", str(mix), "-framerate", str(a.fps), "-i", str(frames / "f%04d.png"),
           "-filter_complex", filtre_v, "-map", "[v]", "-map", "1:a",
           "-t", "%.3f" % info["duree"], "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-r", str(a.fps),
           "-c:a", "aac", "-b:a", "192k",
           # AUCUNE TRACE d'outil dans le fichier livré (ni encodeur, ni signature x264, ni métadonnées)
           "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:v", "+bitexact", "-flags:a", "+bitexact", "-x264-params", "info=0",
           "-movflags", "+faststart", str(sortie) + ".tmp.mp4"]
    r = sh(cmd)
    if r.returncode:
        print(r.stderr); sys.exit(1)
    # 2e passe SANS PERTE : retire la signature de l'encodeur (SEI x264, nom du codec, métadonnées) : aucune trace d'outil dans le fichier livré
    r2 = sh(["ffmpeg", "-v", "error", "-y", "-i", str(sortie) + ".tmp.mp4", "-map", "0", "-c", "copy", "-map_metadata", "-1", "-fflags", "+bitexact",
             "-flags:v", "+bitexact", "-flags:a", "+bitexact", "-bsf:v", "filter_units=remove_types=6", "-metadata:s:v", "handler_name=", "-metadata:s:a", "handler_name=",
             "-movflags", "+faststart", str(sortie)])
    if r2.returncode:
        print(r2.stderr); sys.exit(1)
    os.remove(str(sortie) + ".tmp.mp4")
    # CONTRÔLE DU SON : l'audio du fichier final doit être identique au mixage prévu (même durée, même contenu)
    ctrl_son = "non vérifié"
    try:
        import numpy as np
        def _pcm(f):
            return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout, dtype=np.float32)
        x, y = _pcm(mix), _pcm(sortie); n = min(len(x), len(y))
        ecart = float(np.sqrt(((x[:n] - y[:n]) ** 2).mean())); dur_ok = abs(len(x) - len(y)) / 16000 < 0.05
        ctrl_son = "OK" if (ecart < 0.01 and dur_ok) else "PROBLEME (écart %.4f, durées %.2f / %.2f s)" % (ecart, len(x) / 16000, len(y) / 16000)
    except Exception as ex:
        ctrl_son = "non vérifié (%s)" % ex
    lufs, tp = mesure_lufs(sortie)
    print(json.dumps({"sortie": str(sortie), "voix_avant_lufs": avant["input_i"], "mix_final_lufs": lufs, "mix_crete_vraie_dbfs": tp,
                      "crete_piste_effets_dbfs": round(crete_piste, 1), "voix_naturelle": a.lufs is None, "controle_son": ctrl_son, "effets": rapport}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
