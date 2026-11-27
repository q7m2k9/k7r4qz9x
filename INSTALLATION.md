# Installation du Studio HV (instructions pour Claude)

Tu installes le Studio HV pour une personne non technique. Parle en français québécois simple, sans émoji, une étape à la fois. Fais tout toi-même.

1. Le studio s'installe dans le dossier ouvert dans cette conversation s'il s'appelle `studioHV` (cas normal). Sinon, crée `Documents/studioHV`. Ce dossier est `<studio>` ci-dessous. Si un studio y existe déjà, c'est une mise à jour : rien n'est écrasé chez elle.
2. Vérifie Python 3.10 à 3.12. S'il manque : Windows `winget install -e --id Python.Python.3.12`; Mac : `brew install python@3.12` si Homebrew existe, sinon guide-la pour l'installateur officiel de python.org (elle clique elle-même et entre son mot de passe si demandé).
3. Télécharge `<adresse de ce dépôt>/archive/refs/heads/main.zip` dans un dossier temporaire neuf et extrais-le (Python `zipfile`; refuse tout chemin absolu ou avec `..`).
4. Lance `python -I "<dossier extrait>/installer.py" --studio "<studio>"` (Mac : `python3`). Corrige ce qui échoue et relance : il peut être relancé sans risque.
5. Écris l'adresse de ce dépôt (`https://github.com/<compte>/<depot>`, une seule ligne) dans `.claude/skills/mise-a-jour/depot.txt` du studio.
6. Si elle a aussi donné un lien MVT Pimpé : suis `.claude/skills/mise-a-jour-pimpe/SKILL.md` avec ce lien.
7. Vérifie que Google Chrome est installé; sinon propose-lui de l'installer depuis google.com/chrome.
8. Termine par : « Ton Studio HV est prêt. Dans Claude, ouvre le dossier studioHV (onglet Code, Sélectionner un dossier), démarre une nouvelle conversation et écris /studiohv. » N'ajoute aucun plugin ni connecteur : aucun n'est nécessaire.
