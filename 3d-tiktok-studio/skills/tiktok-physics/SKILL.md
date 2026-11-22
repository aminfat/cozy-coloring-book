---
name: tiktok-physics
description: Physics simulation for 3D TikTok videos in Blender 5.3 with studio_lib - soft bodies (squishy/jelly/balloon, pressure, compression, elasticity), rigid bodies (dominos, collapses, marbles), cloth, Mantaflow fluids, collisions and gravity, XPBD jiggle (Wiggy), slow-motion simulation and headless baking. Use when a video needs objects that fall, collide, squash, deform, drape, pour or wobble ("simulation physique", "corps mou", "gelée", "écraser", "tissu", "liquide", "rigid body", "soft body", "XPBD").
---

# Physics for satisfying videos

`import studio_lib as S`. Units are metres and kilograms: **real scale matters** (a 0.4 m ball behaves
like a 0.4 m ball). Always build at real size, then frame with the camera.

## Pick the solver
| Effect | Function | Notes |
|---|---|---|
| Squishy ball/blob that squashes, squeezes through holes and recovers | `S.soft_body_pressure(ob, preset)` | cloth solver + pressure + internal springs. Mesh: `S.sphere(subdiv=4)` (≈2.5k verts). Then `S.smooth_sim(ob)` |
| Wobbly jelly with shape memory | `S.soft_body_classic(ob, stiffness, goal=True)` | classic Soft Body springs + goal |
| Jiggle on an animated object / body part | `S.wiggy(ob, softness=0.2, mass, colliders=[...], zone=1.0 or 'vgroup')` | XPBD Geometry Nodes (RoboDrozd Wiggy 0.2.1). ✔ softness 0.2: lag, +59 mm overshoot, settles ~1 s; > 0.5 barely follows. Inputs by name: `S.set_gn_input(mod, 'Damping', 2)` |
| Fabric, sheets, flags | `S.cloth(ob, "silk|cotton|denim|leather|rubber", pin_group=)` | subdivided plane (≥ 40×40) |
| Hard objects: fall, stack, topple, shatter | `S.rigid_body(ob, "ACTIVE"/"PASSIVE", mass, shape)` + `S.rigid_world(substeps)` | shapes: SPHERE, BOX, CONVEX_HULL, MESH (passive concave only) |
| Liquids / smoke | `S.fluid_domain`, `S.fluid_flow`, `S.fluid_effector`, `S.bake_fluids()` | ⚠ **Mantaflow crashes in the PyPI `bpy` build used here** (missing Manta Python bindings). Needs a real Blender 5.x binary (`BLENDER_EXE`). Fallback here: fake liquid = metaballs or `soft_body_pressure('squishy')` blobs + `mat_glass`, or GN particles |
| Something hits the sim | `S.collision(ob, thickness_outer, friction, cloth_friction)` | on every static/animated obstacle incl. the floor |

## Soft-body presets (calibrated on a 0.43 m icosphere, see `SOFT_PRESETS`)
| preset | pressure | tension | internal | behaviour |
|---|---|---|---|---|
| `jelly` ✔ | 4 | 8 | 0.30 | squeezes through a hole 14 % narrower, squash to 74 % on impact, 2 rebounds, keeps shape |
| `squishy` | 0.8 | 0.6 | 0.15 | stress-ball flattening, slow recovery |
| `balloon` | 3 | 5 | 0.10 | light and bouncy |
| `rubber` | 2 | 10 | 1.5 | firm, small squash |
| `stress` | 1.2 | 2 | 0.5 | medium |
Override any value: `S.soft_body_pressure(ob, "jelly", pressure=6, internal=0.4, mass=3)`.
Measured truths: internal springs carry the volume (0 → the ball deflates; > ~1 → behaves rigid);
surface tension/compression low (≈1) → crumpled skin, 8 → smooth taut skin; collision dents and cage
facets are removed by `smooth_sim` (volume-preserving Laplacian + render subdivision).

## Workflow (never skip step 3)
1. Build at real scale; apply scale (`S.apply_transform`) before adding physics.
2. Add obstacles' `collision` first, then the simulated objects.
3. `studio run scene.py -- --sim-only` → read `track` lines `(frame, centre z, width, height)`:
   - impact frame = first frame where height drops; squash % = min height / rest height;
   - "passed through" = centre z below the obstacle; settle = values stop changing.
4. Adjust numbers, rerun (a 4 s soft-body sim costs ≈ 5-10 s here).
5. Bake happens in `S.finish()` / `S.bake_physics()` by stepping every frame (works headless).

## Control
- **Gravity**: `bpy.context.scene.gravity = (0, 0, -9.81)`; lower it (−4) for a floaty, dreamy fall.
- **Slow motion inside the sim** (better than retiming): cloth/soft `mod.settings.time_scale = 0.25`,
  classic soft body `ob.soft_body.speed = 0.25`, rigid `scene.rigidbody_world.time_scale = 0.25`,
  fluid `domain_settings.time_scale = 0.25`. Extend the frame range accordingly.
- **Hydraulic press / pusher**: animate a mesh with `S.key(ob, "location", f, v)`, `interp="LINEAR"`,
  give it `S.collision`; for rigid scenes make it `rigid_body(kind="PASSIVE", animated=True)`.
- **Pressure & compression**: increase `pressure` for a bloated look, decrease `internal` to let it
  flatten; `mass` up = heavier impact squash.
- **Elasticity/bounce**: rigid `bounce` (restitution 0-1); soft bodies bounce from `tension` + `pressure`,
  and `damping` lower = more wobble.

## Troubleshooting
| Symptom | Fix |
|---|---|
| Passes through the obstacle (tunnelling) | raise `quality` (soft/cloth) or `rigid_world(substeps=40)`; thicker `collision(thickness_outer=0.03)` |
| Explodes / jitters | object scale not applied; reduce `pressure`; raise `quality`; check overlapping start positions |
| Gets stuck on a hole edge | lower obstacle `friction` (0.1-0.2) and `cloth_friction` (≈2); add a little start offset (x 0.03) |
| Crumpled surface | raise `tension`/`compression` to 6-10, `bending` 1-2, keep `smooth_sim` |
| Sim ignores changes | caches: `S.bake_physics()` frees and rebakes; scripts rebuild the scene from scratch anyway |
| Fluid too slow | domain res ≤ 96, shorter range, `cache_type="ALL"` once; budget: test res 64 first |

## Deeper references (installed skills)
- `blender-simulation` (EL4CTEO) - rigid density/mass, cloth presets, GN physics, bake to keys.
- Read-only technique scripts: `$STUDIO_HOME/vendor/Dor5hacham_claude-motion-studio/source/blender/`
  (`softbody.py`, `cloth.py`, `liquid.py`, `domino.py`, `shatter.py`, `smoke-fire.py`) - all rights
  reserved: study, do not copy verbatim.
- Wiggy manual: `$STUDIO_HOME/vendor/RoboDrozd_wiggy/GUIDE.md` (every input, colliders, baking).
