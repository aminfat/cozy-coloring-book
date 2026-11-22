# CLAUDE 3D TIKTOK STUDIO

Un studio de production vidéo 3D piloté par Claude Code : tu écris une consigne en français, Claude
construit la scène dans Blender, simule la physique, fait le rendu et exporte un MP4 vertical prêt pour
TikTok / Reels / Shorts (1080×1920, H.264, 30 ou 60 fps).

## Installation (idempotente, ne supprime rien qui n'a pas été créé par elle)
```bash
bash 3d-tiktok-studio/install.sh          # options : --no-bpy --no-mcp --no-apt --skills-only
bash ~/3d-studio/scripts/verify.sh        # contrôle complet
```
Ce que fait l'installeur :
1. clone les 11 dépôts sources aux **commits épinglés** de `repos.lock` dans `~/3d-studio/vendor/` ;
2. installe Blender 5.3 (module Python `bpy` depuis PyPI, Cycles CPU) dans `~/3d-studio/.venv`, plus un
   shim `blender` qui émule la ligne de commande Blender (si aucun vrai Blender n'est installé) ;
3. installe Mesa/EGL (EEVEE logiciel), vérifie FFmpeg/libx264 ;
4. installe le serveur MCP `blender` (blender-mcp 1.8.7, **télémétrie désactivée**) et l'enregistre dans
   Claude Code (portée utilisateur) - il démarre tout seul un Blender headless ;
5. installe les 6 skills du studio + 58 skills sélectionnés des dépôts dans `~/.claude/skills`
   (un dossier existant qui n'a pas été créé par l'installeur n'est jamais écrasé) ;
6. ajoute `BLENDER_MCP_PORT` et `STUDIO_HOME` dans `~/.claude/settings.json` sans toucher au reste.

## Les 6 skills du studio
| Skill | Rôle |
|---|---|
| `tiktok-3d-studio` | **Directeur** : lit la consigne, choisit automatiquement les autres skills, pilote tout le pipeline |
| `tiktok-physics` | soft body (presets calibrés), rigid body, cloth, XPBD (Wiggy), collisions, gravité, ralenti physique |
| `tiktok-modeling-textures` | modélisation procédurale, verre, gelée translucide, chrome, or, pierre, béton, marbre |
| `tiktok-camera-animation` | cadrage 9:16, push-in, orbite, crane, zoom, boucles parfaites, slow motion, transitions |
| `tiktok-render-optimize` | Cycles/EEVEE, presets qualité, éclairage studio, budgets de rendu, rendus reprenables |
| `tiktok-edit-export` | FFmpeg : encodage 1080×1920 H.264, boucles, ralenti interpolé, montage, texte, audio, QA |

## Utilisation - il suffit de parler à Claude
> « Fais-moi une vidéo TikTok 3D : une bille en verre bleu tombe dans un bol en béton et rebondit, ralenti, 6 secondes. »
> « Une gelée verte qui se fait écraser par une presse chromée, boucle infinie. »
> « Un cube en marbre qui tourne en boucle parfaite, éclairage produit, 60 fps. »

Claude écrit une fiche de plan, génère `renders/<nom>/scene.py`, valide la physique (`--sim-only`),
te montre des images d'essai, lance le rendu final puis livre le MP4 vérifié.

## Commandes utiles
```bash
studio run scene.py -- --sim-only                         # physique seule (trajectoires chiffrées)
studio run scene.py -- --quality draft --pct 30 --stills 1,30,60   # images d'essai
studio run scene.py -- --quality preview                  # rendu final + MP4
studio encode frames/ out.mp4 --fps 30 --loop pingpong    # boucle aller-retour
studio edit speed in.mp4 out.mp4 --factor 0.5 --interp    # ralenti x2 interpolé
studio edit probe out.mp4                                 # "tiktok_ok": true ?
studio test                                               # scène de test anneau + bille
```

## Fichiers
- `lib/studio_lib.py` - la bibliothèque de construction de scènes (Blender 5.2+, vérifiée sur 5.3)
- `lib/tiktok_edit.py` - montage/export FFmpeg ; `lib/blender_cli.py` - shim `blender` ; `lib/blender_host.py`
  - hôte Blender headless pour MCP (ports 9876 blender-mcp / 9877 protocole bmcp)
- `scripts/test_scene.py` (test d'acceptation), `scripts/verify.sh`, `scripts/physics_check.py`,
  `scripts/mcp_check.py`, `scripts/gallery_check.py`
- `repos.lock` - sources tierces, commits, licences et skills retenus

## Limites connues (environnement cloud actuel)
- Pas de GPU : Cycles tourne sur CPU (≈65 s par image 1080×1920 en qualité `preview`).
- **Fluides Mantaflow indisponibles** dans le module `bpy` PyPI (bindings Manta absents) : il faut un vrai
  binaire Blender 5.x ; `download.blender.org` est bloqué par le réseau de cet environnement.
- Poly Haven et projects.blender.org bloqués : skills `polyhaven-*` et extension officielle Blender MCP
  inutilisables ici (le studio reste 100 % procédural ; le protocole bmcp est émulé par l'hôte headless).
- Skills `image-to-3d` / `multi-image-to-3d` : nécessitent une clé `MESHY_API_KEY`.
- Les dépôts kevinbadi (sans licence) et Dor5hacham (« tous droits réservés ») sont installés localement
  uniquement, jamais redistribués dans ce dépôt.
