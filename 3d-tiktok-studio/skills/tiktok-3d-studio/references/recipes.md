# Viral 3D recipes (RenderX-style) - concept → studio_lib calls

Values marked ✔ were measured in this studio (Blender 5.3, 30 fps, metres). Others are starting points:
always run `--sim-only` and read the tracks before rendering.

| # | Concept (FR) | Hero / materials | Physics | Camera | Length |
|---|---|---|---|---|---|
| 1 | Bille molle qui traverse un anneau ✔ | icosphere r 0.43 `mat_translucent` red; ring `torus(0.58,0.21)` `mat_stone` | `soft_body_pressure("jelly")` + `smooth_sim`; ring/floor `collision(friction 0.15 / 0.6)` | static 44 mm, push-in 12 % | 3-4 s |
| 2 | Presse hydraulique qui écrase une gelée | cube/sphere jelly; press = `cube` `mat_chrome`/`mat_metal` | press animated (`key(ob,"location",...)`, LINEAR) + `collision`; hero `soft_body_pressure("squishy")` | low angle 35 mm, slight orbit 20° | 5 s |
| 3 | Tissu qui tombe sur un objet | plane subdiv 40 `mat_plastic(roughness .6)`/velvet; object `mat_marble` | `cloth(plane,"silk")`, object `collision(thickness .01)` | top-down crane → 3/4 | 4 s |
| 4 | Dominos en spirale | 80 `cube(0.04,0.2,0.4,bevel .005)` `mat_plastic` gradient | `rigid_body(kind ACTIVE, mass .2, BOX)`, floor `PASSIVE`; first domino `key` rotation | tracking dolly along the path | 8-10 s |
| 5 | Cascade de billes en verre | 40 `uv_sphere(0.06)` `mat_glass(dispersion .02)` | `rigid_body(SPHERE, bounce .4)`, bowl `PASSIVE MESH` | macro 85 mm, DOF f/2.8 | 5 s |
| 6 | Cube de gelée qui gigote (loop) | `cube(bevel .08)` `mat_translucent("#7be0ff")` | object `spin`/`key` hop + `wiggy(softness .2, preserve_volume .6)` ✔ (softness 0.2 → +59 mm overshoot, settles in ~1 s) | static, perfect loop | 3 s loop |
| 7 | Pluie de billes chromées sur sol mou | `uv_sphere` `mat_chrome`; floor plane subdiv 60 jelly | rigid balls + floor `cloth` pinned edges, or `wiggy` on floor | 50 mm slow push | 5 s |
| 8 | Pendule de Newton chromé en boucle | 5 `uv_sphere` `mat_chrome` + strings | animated (sine keys) - fake physics loops better | orbit 360° `orbit(loop=True)` | 4 s loop |
| 9 | Pierre vs objet mou (impact lourd) | `uv_sphere`+`add_displace` `mat_stone` (rigid, mass 20); soft target | rigid ACTIVE + target `soft_body_pressure("stress")`; slow-mo via `time_scale` | 120 fps sim → 30 fps (4× ralenti) | 4 s |
| 10 | Splash au ralenti | liquid domain res 96-128 `mat_glass` | ⚠ needs a real Blender binary (Mantaflow is broken in the bpy module here). Fallback: `soft_body_pressure('squishy')` blobs in `mat_glass("#9fd8ff")` | static, `--slowmo 2 --interp` | 3 s |
| 11 | Tour de cubes qui s'effondre | 30 `cube(bevel .01)` `mat_concrete` + 1 `mat_glass` | rigid BOX, `rigid_world(substeps 30)` | crane up + push | 6 s |
| 12 | Produit en boucle parfaite | any hero `mat_gold`/`mat_chrome`, `studio_lights("product")` | none | `orbit(degrees=360, loop=True)` + `--loop none` | 4-6 s |

## Calibrated soft-body presets (`SOFT_PRESETS`)
`jelly` ✔ passes a hole 14 % narrower than itself, squashes to 74 % height on impact, two damped rebounds,
settles at 93 % height (gravity sag). `squishy` flattens more and recovers slowly. `rubber` bounces with a
small squash. Raise `internal` → stiffer/rounder; lower `pressure` + `tension` → floppier.

## Satisfying-video grammar
- Hook ≤ 0.5 s (the hero is already moving or about to). Event ≈ 1 s. Payoff (squash, pop, collapse)
  framed centre, 40-60 % of frame height. 0.5-1 s hold at the end, or a seamless loop.
- One material contrast per video (soft vs hard, glass vs stone, chrome vs matte).
- Keep the hero inside the 9:16 safe area: avoid the top 10 % and bottom 20 % (TikTok UI).
- Sound sells it: a soft "squish"/"thud" on contact frames (see `tiktok-edit-export`).
