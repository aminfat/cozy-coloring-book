---
name: tiktok-montage
description: Monte des vidéos courtes de type vlog/cinématique TikTok (Paris night, Tokyo REC, Barcelona travel) à partir de rushes fournis par l'utilisateur. À utiliser quand l'utilisateur envoie des vidéos à monter "dans le même style" que ses références.
---

# TikTok montage — 3 styles de référence

Analyse faite sur 3 références (1024x576, 13–17 s, audio AAC, musique + sons ambiants).
Outils: `ffmpeg` (drawtext, xfade, curves, eq, vignette, tblend OK), `python3` + Pillow/numpy. Pas de whisper/opencv.
Rendu: `python3 .claude/skills/tiktok-montage/montage.py edit.json out.mp4` (voir `edit.example.json`).

## Règles communes (ADN)
- Durée totale 12–17 s. Plans courts: **0.3–1.2 s**, rythme accéléré au milieu, 1–2 plans plus longs (1.5–2.5 s) comme respirations.
- **Cuts secs** calés sur la musique/les transients (pas de fondus). Transitions = whip pan / flou de mouvement / flash blanc / zoom punch / glitch RGB — jamais de dissolve classique.
- Caméra: grand-angle stabilisé (Osmo Pocket / GoPro), POV, travelling à hauteur d'épaule, plongées/contre-plongées sur les bâtiments, sujets vus de dos qui marchent.
- Étalonnage cinématique contrasté, ombres profondes, highlights chauds; ratio 16:9 (adapter en 9:16 si demandé).
- Structure: **hook** (plan sujet + titre XXL) → montage rapide de lieux/gens → micro-narration (repas, métro, hôtel, boutique) → plan de fin posé/sombre.
- Typographie: titre énorme qui apparaît pendant les 1ers plans, mots-clés brefs ("WHAT!") en **contour seul**, calés sur le son. Texte sous/derrière le sujet possible.
- Ne pas ajouter de watermark/UI TikTok (la barre de recherche finale et le logo des refs sont de l'interface TikTok, pas du montage).

## Style A — "Nights in Paris" (nuit, urbain, premium)
- Hook: sujet de dos/face sur les quais de nuit, titre **jaune #FFD400 gras condensé** "NIGHTS IN / PARIS" (PARIS énorme, "NIGHTS IN" petit au-dessus, centré, zoom-in rapide à l'apparition, mot sur le sujet).
- ~30 cuts en 11 s, souvent 0.2–0.5 s en rafale (7.6→9.7 s = 8 cuts). Une **frame blanche flash** (~0.15 s) au milieu comme hit.
- Mots en contour jaune ("WHAT!", "LOVE Y'ALL") superposés, semi-transparents, calés sur la voix/son.
- Grade: noirs écrasés, bleu nuit, jaune/orange des lampadaires, lueurs néon (rose/violet bowling). Moments de jour bleu en contraste.
- Plans types: métro (quai + intérieur), Arc de Triomphe + bus, hôtel luxe, Champs-Élysées de nuit, fast-food entre potes, miroir selfie, Louvre. Fin sombre, sujet en contre-jour.
- Musique: trap/drill ~100 bpm, onsets ~0.3 s.

## Style B — "Tokyo REC" (caméscope, pastel/teal-orange)
- Overlay constant **viseur caméscope**: texte "REC." blanc centré (point rouge/orange après REC), petits "++" ou "↔" sur les bords gauche/droite à mi-hauteur.
- Plans fixes composés (symétrie, vending machines, passage à niveau, 7-Eleven), personnages entrant dans le cadre (vélo qui traverse, couple qui marche).
- Transitions: glitch/ghost (superposition RGB décalée ~3 frames), lens-flare/light-leak, passage de train comme masque.
- Grade: pastel désaturé, teal dans les ombres, orange/rouge brique, ciel bleu cyan, lumière naturelle contrastée; nuit = rouges/verts néon.
- Cuts ~0.3–0.7 s, plans bruts jusqu'à 1.2 s. Musique lo-fi/city pop, peu de voix.

## Style C — "Barcelona / Osmo Pocket 3" (travel vlog, jour, punchy)
- Intro gag: **flash 0.2 s d'une page de texte** avec mot surligné jaune ("Vlogging" + soulignement rouge) puis cut sur scène réelle.
- Titre **serif gras rouge #E10600** ("Barcelona", très gros, bords chargés) + sous-titre serif blanc contour ("Osmo Pocket 3"), ~1.5 s sur le 2e plan.
- Plans en contre-plongée sur façades + ciel bleu, whip pans floutés (motion blur directionnel) entre intérieurs (magasin, rayons) et rue, speed ramps, personnes interagissant avec la caméra (enfants qui saluent).
- Grade: saturé chaud, ciel cyan, peau lumineuse, léger sur-contraste. Cuts ~0.7–1.3 s (plus posé), onsets ~0.67 s (~90 bpm).

## Workflow quand l'utilisateur envoie des rushes
1. `ffprobe` + planche contact (`fps=2,tile`) de chaque rush; scene-detect `select='gt(scene,0.25)'`.
2. Demander (si absent): style A/B/C, titre, durée, musique, format 16:9 ou 9:16.
3. Sélectionner les meilleurs 0.4–1.2 s de chaque rush (mouvement, lumière, sujet net), ordre = hook → rafale → respiration → fin.
4. Écrire `edit.json`, rendre, extraire une planche de contrôle (frames à 2 fps) et vérifier titre/cuts/audio, itérer.
5. Livrer le mp4 dans le répertoire du projet (ou scratchpad) via SendUserFile.
