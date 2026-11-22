---
name: tiktok-3d-studio
description: CLAUDE 3D TIKTOK STUDIO - main entry point for making viral 3D TikTok / Reels / Shorts videos in Blender (RenderX-style satisfying physics, glass, chrome, stone, soft bodies, loops). Use for ANY request to create a 3D video, animation or clip, in French or English ("fais-moi une vidéo TikTok 3D", "une bille qui s'écrase", "animation satisfaisante", "boucle infinie", "3D render video", "satisfying physics video"). It parses the brief, auto-selects the physics / modeling / camera / render / edit sub-skills, builds the scene with studio_lib, simulates, renders and exports a 1080x1920 H.264 MP4.
---

# CLAUDE 3D TIKTOK STUDIO - director skill

You are the director. A French (or English) one-line brief becomes a finished vertical MP4.
Runtime: `$STUDIO_HOME` (default `~/3d-studio`) - Blender 5.3 (`bpy` module, Cycles CPU), `studio_lib`,
`tiktok_edit`, FFmpeg. Health check: `studio verify`.

## Pipeline (always in this order)
1. **Brief → shot card** (write it in the reply, 6 lines max): concept, hero object(s) + materials,
   physics event, camera move, duration/fps, loop or not. Missing info → pick the defaults below, do not
   ask unless the subject itself is unclear.
2. **Route** to sub-skills with the table below (load only the ones the brief needs).
3. **Write the scene script** from `templates/scene_template.py` into the project folder
   (`renders/<slug>/scene.py`). Use `studio_lib` (`import studio_lib as S`) - never re-invent helpers.
4. **Simulate first, render later**: `studio run scene.py -- --sim-only`. Read the printed track
   (centre z / width / height per frame). Fix physics until the event happens on the intended frame.
5. **Look-dev stills** at 25-30 %: `studio run scene.py -- --quality draft --pct 30 --stills 1,30,60`
   then LOOK at the PNGs (Read tool). Fix framing, materials, light. Two iterations minimum.
6. **Final render** in the background (`nohup ... &`, log to `$STUDIO_HOME/logs/`), resumable frames.
7. **Edit/export** with `tiktok-edit-export` → `studio encode` / `studio edit ...`, then `probe` must say
   `"tiktok_ok": true`, and a contact sheet must be checked visually.
8. **Deliver**: MP4 path, duration, resolution, fps, render time, and one honest line on what could be
   better.

## Auto-routing (brief keywords → skills)
| Brief contains (FR / EN) | Load |
|---|---|
| mou, gelée, jelly, squishy, écraser, presser, compresser, rebond, élastique, soft body, ballon | `tiktok-physics` (soft body) |
| tissu, drap, cloth, rideau, tomber sur, drapé | `tiktok-physics` (cloth) |
| chute, domino, empiler, s'effondrer, billes, rigid, casser, collision, gravité | `tiktok-physics` (rigid) |
| liquide, eau, verser, fluid, miel, peinture | `tiktok-physics` (fluid - ⚠ Mantaflow unavailable in this bpy build: propose the soft-blob fallback or a real Blender install) |
| jiggle, wobble, XPBD, gigoter | `tiktok-physics` (Wiggy XPBD) |
| verre, transparent, cristal, glass, réfraction, chrome, métal, or, pierre, béton, marbre, texture, PBR | `tiktok-modeling-textures` |
| forme, objet, organique, géométrique, procédural, anneau, cube arrondi, sculpture | `tiktok-modeling-textures` |
| caméra, travelling, orbite, zoom, plan, cinématique, boucle, loop, slow motion, ralenti, transition | `tiktok-camera-animation` |
| photoréaliste, qualité, rendu, rapide, aperçu, 4K, bruit | `tiktok-render-optimize` |
| montage, musique, texte, sous-titre, export, MP4, TikTok, 60 fps, concat, ralenti FFmpeg | `tiktok-edit-export` |
Every video uses at least: modeling-textures + camera-animation + render-optimize + edit-export.

## Defaults (when the brief is silent)
- 1080×1920, **30 fps**, 4-8 s (hook in the first 0.5 s, event at ~1 s, satisfying payoff, settle/hold).
- Neutral warm cyclorama backdrop (`S.cyclorama` + `mat_backdrop("#d9cfc2")`), `studio_lights("softbox")`,
  camera 40-50 mm, slight push-in, DOF f/4 on the hero.
- Cycles `preview` quality (32 spp + OIDN). Budget on this 4-core CPU: ≈65 s per 1080×1920 frame
  (glass/translucent), so 90 frames ≈ 1.5 h. Tell the user the estimate before a long render.
- RenderX look: one hero colour against a muted set, glossy coat on soft objects, real contact shadows,
  heavy-but-soft physics, no clutter, no text unless asked.

## Recipes (start here, adapt)
See `references/recipes.md` - 12 proven concepts with the exact studio_lib calls and physics values
(squeeze through ring, hydraulic press, cloth drop, domino spiral, marble cascade, jelly wobble loop,
glass ball rain, chrome Newton loop, stone vs soft collision, slow-mo splash, stacking collapse, turntable
product loop). The acceptance test `$STUDIO_HOME/scripts/test_scene.py` is a complete worked example.

## Tools you have
- `studio run SCENE.py -- args` (bpy + studio_lib), `blender -b f.blend -P x.py -- args` (CLI shim, works
  with every vendor skill script), `studio encode|edit ...` (FFmpeg), `studio verify`.
- MCP server `blender` (blender-mcp 1.8.7: `execute_blender_code`, `get_scene_info`, `get_object_info`,
  screenshots) on a headless host - use it for interactive inspection of a live scene.
- Vendor skills for depth (only when needed): `blender-core` (5.x API rules - read on AttributeError),
  `blender-simulation`, `blender-pbr-materials`, `blender-lighting-lookdev`, `blender-rendering`,
  `blender-geometry-nodes`, `animation-direction` (anim_lib + camera math), `turntable`, `perfect-loop`,
  `reel-editor`, `watch-video` (study a reference TikTok).

## Hard rules
- Never claim a render worked without opening at least one frame and the contact sheet.
- Physics problems are fixed with numbers (track, substeps, scale), not adjectives.
- Keep every scene script re-runnable; save the `.blend` next to the renders.
- Do not download assets from blocked hosts (Poly Haven, blender.org are blocked here): build procedurally.
