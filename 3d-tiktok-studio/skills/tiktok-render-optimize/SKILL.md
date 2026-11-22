---
name: tiktok-render-optimize
description: Rendering and optimization for 3D TikTok videos with Blender 5.3 Cycles/EEVEE via studio_lib - studio lighting rigs, photoreal glass refraction/reflection, chrome, quality presets, denoising, look-dev stills, render time budgets on CPU, resumable background renders. Use for "rendu photoréaliste", "éclairage studio", "réflexions", "réfraction", "qualité de rendu", "rendu plus rapide", "bruit", "Cycles", "EEVEE".
---

# Render & optimize

## This machine (measured)
- Blender 5.3 `bpy` module, **Cycles CPU** (4 cores; GPU auto-used if a CUDA/OptiX/HIP/Metal device exists).
- 1080×1920, `preview` (32 spp + OpenImageDenoise), translucent hero + stone + backdrop: **≈65 s/frame**.
  `draft` at 25-30 %: ≈2.5 s/frame. 90 frames final ≈ 1.5 h. Tell the user before > 30 min.
- EEVEE works through Mesa software OpenGL (llvmpipe) but is slow (≈50 s for the first frame, shader
  compile) and lower quality on glass: use Cycles unless the user asks for EEVEE.

## Quality presets - `S.render_quality(name)`
| preset | spp | res % | bounces (max/transmission) | caustics | use |
|---|---|---|---|---|---|
| `draft` | 16 | 50 | 6/8 | no | blocking, timing |
| `preview` | 32 | 100 | 8/10 | no | default final on CPU |
| `final` | 128 | 100 | 12/16 | yes | GPU or overnight |
| `glass` | 256 | 100 | 16/32 | yes | clear glass, liquids, dispersion |
Adaptive sampling + OIDN denoise are always on. `--pct N` overrides resolution % for tests.

## Look-dev loop (mandatory)
1. `--quality draft --pct 30 --stills 1,30,60` → open the PNGs with Read.
2. Check: exposure (no clipped whites on the backdrop), material read (stone vs concrete vs plastic),
   contact shadows, hero size/position in 9:16, noise on glass.
3. One full-res still of the hardest frame (`--quality preview --stills 30`) → time it → budget.
4. Final: `nohup studio run scene.py -- --quality preview > $STUDIO_HOME/logs/<slug>.log 2>&1 &`.
   Frames are skipped if already rendered → a crashed render resumes by re-running.

## Lighting
`S.studio_lights(style, target, scale, warm)`:
- `softbox` - big soft key + cool fill + rim: soft bodies, jelly, clay, food-like.
- `product` - crisp key + two tall strip lights + top: chrome, glass, gold (reflections draw the shape).
- `dramatic` - dark world, strong key + rim: stone, metal, moody.
- `top` - single overhead softbox: flat-lay, cloth drops.
World fill: `S.world_color("#efe9e1", 0.3-0.5)`. Colour management is AgX + "Medium High Contrast".
Deeper: `blender-lighting-lookdev` (HDRI, 3-point math), `blender-time-of-day` (sun/sky moods).

## Photoreal glass, reflections, chrome
- Glass needs something to refract: a gradient backdrop, coloured objects behind, or strip lights.
- `render_quality("glass")` for clear glass; translucent coloured jelly is fine at `preview`.
- Chrome = reflections only: never a plain black world; use `product` lights or a bright backdrop.
- Fireflies: raise `adaptive_threshold`, enable `blur_glossy` (preset does), clamp
  `scene.cycles.sample_clamp_indirect = 10`.

## Speed levers (in order)
1. Resolution % for tests. 2. Fewer samples + OIDN. 3. Lower transmission bounces when no clear glass.
4. `render.use_persistent_data` (on in presets). 5. Shorter clip / 30 fps instead of 60.
6. Hide heavy sim helpers from render. 7. Never render more frames than the edit needs.
Batch/compositor/advanced settings: `blender-rendering` (EL4CTEO).
